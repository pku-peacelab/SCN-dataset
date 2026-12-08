function mov_data = LoadImgSeq(varargin)
%   LoadImgSeq, wu20191002
%   Ôö¼Óvarargin£¬wu20191224

    if nargin > 0
        [varargin{:}] = convertStringsToChars(varargin{:});
    end
    
    if size(varargin,2)==1
        pathname = varargin{1,1};
        fileDir = dir(pathname);
        startframe = 1;
        endframe = size(fileDir,1)-2;
    elseif size(varargin,2)==2
        pathname = varargin{1,1};
        fileDir = dir(pathname);
        startframe = varargin{1,2}(1,1);
        endframe = varargin{1,2}(1,2);
        endframe = min(endframe,size(fileDir,1)-2);
    end
    
    videolength = endframe - startframe + 1;
    try
        Y_tmp = imread([pathname,filesep,fileDir(3).name]);
        mov_data = zeros(size(Y_tmp,1),size(Y_tmp,2),videolength);
    catch
        mov_data = [];
        return;
    end
    fprintf('Loading...');
    name_dirpath_all = Sortnat_Name(fileDir);
    half_videolength = ceil(videolength/2);
    for i=startframe:endframe
        if (i~=endframe) && (mod(i-startframe+1,half_videolength)==0)
            fprintf('50%%..');
        end
        Y_tmp = [];
        Y_tmp = imread([pathname,filesep,name_dirpath_all{i,1}]);
        if length(size(Y_tmp))>2
            Y_tmp = rgb2gray(Y_tmp);
        end
        mov_data(:,:,i-startframe+1) = Y_tmp;
    end
    fprintf('100%%,finished!\n');
end

